import { useQuery } from "@tanstack/react-query";
import { useVirtualizer } from "@tanstack/react-virtual";
import { useDeferredValue, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, type PlanItem } from "../api/client";
import { Icon } from "../components/Icon";
import { Empty, Figures, Named, PageHead } from "../components/ui";
import { WhyDrawer } from "../components/WhyDrawer";
import { formatNumber } from "../format";
import { useCurrentPlan } from "../state/data";
import { useFactory } from "../state/factory";

type Band = { key: string; gtc: string | null; name: string; count: number; blocks: number };
type Row = { kind: "band"; band: Band } | { kind: "order"; item: PlanItem; start: boolean; end: boolean };

const BAND_HEIGHT = 64;
const ROW_HEIGHT = 38;

export function PlanPage() {
  const { t } = useTranslation();
  const { factoryId } = useFactory();
  const { plan, isLoading, hasPlan } = useCurrentPlan();
  const groups = useQuery({
    queryKey: ["item-groups", factoryId],
    queryFn: () => api.itemGroups(factoryId!),
    enabled: !!factoryId,
  });
  const groupNames = useMemo(
    () => new Map((groups.data ?? []).map((g) => [g.item_group, g.business_name_da])),
    [groups.data],
  );
  const [query, setQuery] = useState("");
  const [onlyFlagged, setOnlyFlagged] = useState(false);
  const [selected, setSelected] = useState<PlanItem | null>(null);
  const deferredQuery = useDeferredValue(query.trim().toLowerCase());

  const placed = useMemo(
    () => (plan?.items ?? []).filter((i) => i.position != null).sort((a, b) => a.position! - b.position!),
    [plan],
  );

  const bands = useMemo(() => {
    const out: Band[] = [];
    let blocks = new Set<number>();
    for (const it of placed) {
      const key = it.values.gtc ?? "";
      let band = out[out.length - 1];
      if (!band || band.key !== key) {
        blocks = new Set();
        band = {
          key,
          gtc: it.values.gtc,
          name: it.values.gtc_description ?? it.values.gtc ?? t("common.noGtc"),
          count: 0,
          blocks: 0,
        };
        out.push(band);
      }
      band.count += 1;
      blocks.add(it.block ?? -1);
      band.blocks = blocks.size;
    }
    return out;
  }, [placed, t]);

  const rows = useMemo(() => {
    const visible = placed.filter((it) => {
      if (onlyFlagged && !it.flags.length) return false;
      if (!deferredQuery) return true;
      const v = it.values;
      return [v.order_no, v.item_name, v.product_no].some((s) => s?.toLowerCase().includes(deferredQuery));
    });
    const out: Row[] = [];
    const bandIndex = new Map<string, number>();
    const byKey = new Map(bands.map((b) => [b.key, b]));
    visible.forEach((it, i) => {
      const key = it.values.gtc ?? "";
      const prev = visible[i - 1];
      const next = visible[i + 1];
      if (!prev || (prev.values.gtc ?? "") !== key) {
        bandIndex.set(key, out.length);
        out.push({ kind: "band", band: byKey.get(key)! });
      }
      out.push({
        kind: "order",
        item: it,
        start: !prev || prev.block !== it.block,
        end: !next || next.block !== it.block,
      });
    });
    return { rows: out, bandIndex };
  }, [placed, bands, onlyFlagged, deferredQuery]);

  const scroller = useRef<HTMLDivElement>(null);
  const virtualizer = useVirtualizer({
    count: rows.rows.length,
    getScrollElement: () => scroller.current,
    estimateSize: (i) => (rows.rows[i].kind === "band" ? BAND_HEIGHT : ROW_HEIGHT),
    overscan: 16,
  });
  const firstVisible = virtualizer.getVirtualItems()[0]?.index ?? 0;
  let activeBand = "";
  for (let i = Math.min(firstVisible + 1, rows.rows.length - 1); i >= 0; i--) {
    const r = rows.rows[i];
    if (r?.kind === "band") {
      activeBand = r.band.key;
      break;
    }
    if (r?.kind === "order") {
      activeBand = r.item.values.gtc ?? "";
      break;
    }
  }

  if (!hasPlan && !isLoading) {
    return (
      <>
        <PageHead step={2} title={t("pages.plan.title")} lead={t("pages.plan.lead")} />
        <Empty
          title={t("pages.plan.emptyTitle")}
          text={t("pages.plan.emptyText")}
          action={{ to: "/hent-ordrer", label: t("common.goToImport") }}
        />
      </>
    );
  }
  if (!plan) return <PageHead step={2} title={t("pages.plan.title")} lead={t("common.loading")} />;

  const flagged = plan.items.filter((i) => i.flags.length).length;
  const maxBand = Math.max(1, ...bands.map((b) => b.count));
  const c = (k: string) => t(`pages.plan.columns.${k}`);

  return (
    <>
      <PageHead step={2} title={t("pages.plan.title")} lead={t("pages.plan.lead")} />
      <Figures
        items={[
          { label: t("pages.plan.inPlan"), value: formatNumber(plan.summary.in_plan), tone: "primary" },
          { label: t("pages.plan.blocks"), value: formatNumber(plan.summary.blocks) },
          { label: t("pages.plan.groups"), value: formatNumber(bands.length) },
          { label: t("pages.plan.flagged"), value: formatNumber(flagged), tone: flagged ? "warning" : undefined },
          { label: t("pages.plan.toDecide"), value: formatNumber(plan.summary.needs_decision) },
        ]}
      />
      <div className="plan">
        <nav className="index" aria-label={t("pages.plan.index")}>
          <div className="index__head">{t("pages.plan.index")}</div>
          {bands.map((b) => (
            <button
              key={b.key}
              className="index__item"
              data-active={b.key === activeBand}
              onClick={() => {
                const idx = rows.bandIndex.get(b.key);
                if (idx != null) virtualizer.scrollToIndex(idx, { align: "start" });
              }}
            >
              <span className="index__name" title={b.name}>
                {b.name}
              </span>
              <span className="index__count">{formatNumber(b.count)}</span>
              <span className="index__bar" aria-hidden>
                <span style={{ width: `${(b.count / maxBand) * 100}%` }} />
              </span>
            </button>
          ))}
        </nav>

        <div>
          <div className="toolbar">
            <label className="search">
              <span className="search__icon">
                <Icon name="search" size={16} />
              </span>
              <input
                className="input"
                placeholder={t("pages.plan.search")}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                aria-label={t("pages.plan.search")}
              />
            </label>
            <div className="toggle" role="group">
              <button aria-pressed={!onlyFlagged} onClick={() => setOnlyFlagged(false)}>
                {t("pages.plan.all")}
              </button>
              <button aria-pressed={onlyFlagged} onClick={() => setOnlyFlagged(true)}>
                {t("pages.plan.onlyFlagged")}
              </button>
            </div>
          </div>
          <div className="grid" ref={scroller} data-testid="plan-grid">
            <div className="grid__row grid__head" role="row">
              <span>{c("block")}</span>
              <span className="num">{c("pos")}</span>
              <span>{c("order")}</span>
              <span>{c("item")}</span>
              <span>{c("itemGroup")}</span>
              <span>{c("family")}</span>
              <span>{c("first")}</span>
              <span className="num">{c("primary")}</span>
              <span className="num">{c("secondary")}</span>
              <span>{c("product")}</span>
              <span>{c("note")}</span>
            </div>
            {rows.rows.length === 0 && <p className="grid__nomatch">{t("pages.plan.noMatch")}</p>}
            <div style={{ height: virtualizer.getTotalSize(), position: "relative" }}>
              {virtualizer.getVirtualItems().map((vr) => {
                const row = rows.rows[vr.index];
                const style = {
                  position: "absolute" as const,
                  top: 0,
                  left: 0,
                  right: 0,
                  height: vr.size,
                  transform: `translateY(${vr.start}px)`,
                };
                if (row.kind === "band") {
                  return (
                    <div key={vr.key} className="grid__band" style={style}>
                      <span className="grid__band-title">
                        <span className="grid__band-name">{row.band.name}</span>
                        {row.band.gtc && row.band.gtc !== row.band.name && <span className="code">{row.band.gtc}</span>}
                      </span>
                      <span className="code">
                        {t("pages.plan.bandMeta", {
                          orders: t("common.ordersCount", { count: row.band.count }),
                          blocks: row.band.blocks,
                        })}
                      </span>
                    </div>
                  );
                }
                const it = row.item;
                const v = it.values;
                return (
                  <div
                    key={vr.key}
                    className="grid__row"
                    style={style}
                    data-band={(it.block ?? 0) % 2 ? "odd" : "even"}
                    data-selected={selected?.values.order_no === v.order_no}
                    onClick={() => setSelected(it)}
                    role="row"
                    tabIndex={0}
                    onKeyDown={(e) => e.key === "Enter" && setSelected(it)}
                  >
                    <span className="blockcell" data-start={row.start} data-end={row.end}>
                      <span>{it.block}</span>
                    </span>
                    <span className="num muted">{formatNumber(it.position)}</span>
                    <span>{v.order_no}</span>
                    <span title={v.item_name ?? ""}>{v.item_name}</span>
                    <span>
                      <Named name={v.item_group ? groupNames.get(v.item_group) : null} code={v.item_group} />
                    </span>
                    <span>{v.family || <span className="faint">–</span>}</span>
                    <span className="dimension-first">
                      {v.primary_dimension ? t(`dimension.${v.primary_dimension}`) : "–"}
                    </span>
                    <span className="num grid__primary">{formatNumber(v.primary_sort_value)}</span>
                    <span className="num">{formatNumber(v.secondary_sort_value)}</span>
                    <span className="code">{v.product_no}</span>
                    <span>
                      {it.flags.length ? (
                        <span title={it.flags.map((f) => t(`flags.${f}`)).join(", ")}>
                          <span className="flag" />
                          {t(`flags.${it.flags[0]}`)}
                        </span>
                      ) : (
                        <span className="why">{t("pages.plan.why")} →</span>
                      )}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
      <WhyDrawer planId={plan.id} item={selected} total={plan.summary.in_plan} onClose={() => setSelected(null)} />
    </>
  );
}
