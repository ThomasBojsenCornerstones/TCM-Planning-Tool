import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api, type RuleCard } from "../api/client";
import { PageHead } from "../components/PageHead";
import { formatDate } from "../format";
import { useFactory } from "../state/factory";

const STEP_ORDER = ["1", "2", "3", "4", "5", "manual"];

function Card({ rule }: { rule: RuleCard }) {
  const { t } = useTranslation();
  const scope = rule.scope_id === "global" ? t("rule.scopeGlobal") : rule.scope_id;
  return (
    <article className="card" data-testid={`rule-${rule.key}`}>
      <div className="card__top">
        <h3 className="card__title">
          {rule.title_da} <span className="code">({rule.key})</span>
        </h3>
        <span className={`badge badge--${rule.status}`}>{t(`rule.status.${rule.status}`)}</span>
      </div>
      <p className="card__sentence">{rule.sentence_da}</p>
      {rule.assumptions.length > 0 && (
        <ul className="assumptions" aria-label={t("rule.assumptions")}>
          {rule.assumptions.map((a) => (
            <li key={a.text}>
              {a.text} <em>({a.confirmed ? t("rule.confirmed") : t("rule.notConfirmed")})</em>
            </li>
          ))}
        </ul>
      )}
      <div className="card__meta">
        <span>{t("rule.version", { version: rule.version })}</span>
        <span>
          {t("rule.scope")}: {scope}
        </span>
        <span>
          {t("rule.owner")}: {rule.owner ?? t("rule.noOwner")}
          {rule.approved_at && ` · ${formatDate(rule.approved_at)}`}
        </span>
        <span title={rule.source}>
          {t("rule.source")}: {rule.source}
        </span>
      </div>
    </article>
  );
}

export function RulesPage() {
  const { t } = useTranslation();
  const { factoryId } = useFactory();
  const { data, isLoading, isError } = useQuery({
    queryKey: ["rules", factoryId],
    queryFn: () => api.rules(factoryId!),
    enabled: !!factoryId,
  });
  const byStep = STEP_ORDER.map((step) => ({ step, rules: (data ?? []).filter((r) => r.step === step) })).filter(
    (g) => g.rules.length,
  );
  return (
    <>
      <PageHead title={t("pages.rules.title")} lead={t("pages.rules.lead")} />
      {isLoading && <p>{t("pages.rules.loading")}</p>}
      {isError && <p className="notice">{t("pages.rules.error")}</p>}
      <div className="steps">
        {byStep.map(({ step, rules }) => (
          <section key={step} aria-labelledby={`step-${step}`}>
            <div className="step__head">
              {step !== "manual" && <span className="step__num">{step}</span>}
              <h2 id={`step-${step}`}>{t(`steps.${step}`)}</h2>
            </div>
            <div className="cards">
              {rules.map((r) => (
                <Card key={r.key} rule={r} />
              ))}
            </div>
          </section>
        ))}
      </div>
    </>
  );
}
