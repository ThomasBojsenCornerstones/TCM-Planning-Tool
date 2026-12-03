import * as Tabs from "@radix-ui/react-tabs";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { api, type Scope } from "../api/client";
import { PageHead } from "../components/ui";
import { useFactory } from "../state/factory";

const M3_FIELDS = ["company", "division", "facility", "warehouse", "planned_order_status_on_upload", "warning_flags"];

function depth(scope: Scope, all: Scope[]): number {
  let d = 0;
  let cur: Scope | undefined = scope;
  while (cur?.parent_id) {
    d += 1;
    cur = all.find((s) => s.id === cur!.parent_id);
  }
  return d;
}

function Origin({ scopeId, current, all }: { scopeId: string; current: string; all: Scope[] }) {
  const { t } = useTranslation();
  if (scopeId === current) return <span className="badge badge--primary">{t("pages.factories.own")}</span>;
  const name = all.find((s) => s.id === scopeId)?.name_da ?? scopeId;
  return <span className="code">{t("pages.factories.inherited", { scope: name })}</span>;
}

export function FactoriesPage() {
  const { t } = useTranslation();
  const { factoryId } = useFactory();
  const scopes = useQuery({ queryKey: ["scopes"], queryFn: api.scopes });
  const all = scopes.data ?? [];
  const [chosen, setChosen] = useState<string | null>(null);
  const current = chosen ?? factoryId ?? all[0]?.id ?? null;
  const scope = all.find((s) => s.id === current);
  const enabled = !!current;
  const settings = useQuery({ queryKey: ["settings", current], queryFn: () => api.settings(current!), enabled });
  const groups = useQuery({ queryKey: ["item-groups", current], queryFn: () => api.itemGroups(current!), enabled });
  const gtc = useQuery({ queryKey: ["gtc", current], queryFn: () => api.gtcCodes(current!), enabled });
  const m3 = (scope?.config?.m3 ?? null) as Record<string, unknown> | null;

  const ordered: Scope[] = [];
  const visit = (parent: string | null) => {
    for (const s of all.filter((x) => x.parent_id === parent).sort((a, b) => a.name_da.localeCompare(b.name_da, "da"))) {
      ordered.push(s);
      visit(s.id);
    }
  };
  visit(null);
  const answer = (value: unknown, optionsDa: Record<string, string> | null) => {
    const v = String(value);
    if (optionsDa?.[v]) return optionsDa[v];
    const known = t(`settingValues.${v}`, { defaultValue: "" });
    return known || v;
  };

  return (
    <>
      <PageHead title={t("pages.factories.title")} lead={t("pages.factories.lead")} />
      <div className="factories">
        <nav aria-label={t("pages.factories.structure")}>
          <ul className="tree">
            {ordered.map((s) => (
              <li key={s.id}>
                <button
                  className="tree__item"
                  data-active={s.id === current}
                  onClick={() => setChosen(s.id)}
                  data-depth={depth(s, all)}
                >
                  {depth(s, all) > 0 && <span className="tree__branch">└</span>}
                  {s.name_da}
                </button>
              </li>
            ))}
          </ul>
        </nav>
        {scope && (
          <section className="panel panel--pad">
            <h2>{scope.name_da}</h2>
            <p className="code">{scope.id}</p>
            {m3 ? (
              <dl className="kv">
                {M3_FIELDS.filter((f) => m3[f] != null).map((f) => (
                  <div key={f}>
                    <dt>{t(`pages.factories.m3.${f}`)}</dt>
                    <dd>{Array.isArray(m3[f]) ? (m3[f] as string[]).join(" · ") : String(m3[f])}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              scope.kind !== "global" && <p className="muted section">{t("pages.factories.noM3")}</p>
            )}
            <Tabs.Root defaultValue="settings">
              <Tabs.List className="tabs__list">
                <Tabs.Trigger className="tabs__trigger" value="settings">
                  {t("pages.factories.tabs.settings")}
                </Tabs.Trigger>
                <Tabs.Trigger className="tabs__trigger" value="groups">
                  {t("pages.factories.tabs.itemGroups")} <span className="faint">{groups.data?.length ?? ""}</span>
                </Tabs.Trigger>
                <Tabs.Trigger className="tabs__trigger" value="gtc">
                  {t("pages.factories.tabs.gtc")} <span className="faint">{gtc.data?.length ?? ""}</span>
                </Tabs.Trigger>
              </Tabs.List>
              <Tabs.Content value="settings">
                {settings.data?.map((s) => (
                  <div className="question" key={s.key}>
                    <span className="question__q">{s.question_da}</span>
                    <span>
                      <span className="question__a">{answer(s.value, s.options_da)}</span>{" "}
                      <Origin scopeId={s.scope_id} current={current!} all={all} />
                    </span>
                  </div>
                ))}
              </Tabs.Content>
              <Tabs.Content value="groups">
                <table className="mini-table">
                  <thead>
                    <tr>
                      <th>{t("pages.factories.itemGroup")}</th>
                      <th>{t("pages.factories.family")}</th>
                      <th>{t("pages.factories.finishFirst")}</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {groups.data?.map((g) => (
                      <tr key={g.item_group}>
                        <td>
                          {g.business_name_da ? `${g.business_name_da} ` : ""}
                          <span className={g.business_name_da ? "code" : ""}>{g.item_group}</span>
                        </td>
                        <td>{g.family}</td>
                        <td>{g.finish_first === "width" ? t("common.widthFirst") : t("common.heightFirst")}</td>
                        <td>
                          <Origin scopeId={g.scope_id} current={current!} all={all} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Tabs.Content>
              <Tabs.Content value="gtc">
                <table className="mini-table">
                  <thead>
                    <tr>
                      <th>{t("pages.factories.description")}</th>
                      <th>{t("pages.factories.gtc")}</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {gtc.data?.map((g) => (
                      <tr key={g.gtc}>
                        <td>{g.description}</td>
                        <td className="code">{g.gtc}</td>
                        <td>
                          <Origin scopeId={g.scope_id} current={current!} all={all} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Tabs.Content>
            </Tabs.Root>
          </section>
        )}
      </div>
    </>
  );
}
