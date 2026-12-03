import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api, type RuleCard } from "../api/client";
import { Notice, PageHead } from "../components/ui";
import { formatDate } from "../format";
import { useFactory } from "../state/factory";

const STEP_ORDER = ["1", "2", "3", "4", "5", "manual"];

function Rule({ rule }: { rule: RuleCard }) {
  const { t } = useTranslation();
  const scope = rule.scope_id === "global" ? t("rule.scopeGlobal") : rule.scope_id;
  return (
    <article className="rule" data-testid={`rule-${rule.key}`}>
      <div className="rule__top">
        <h3 className="rule__title">
          {rule.title_da} <span className="code">{rule.key}</span>
        </h3>
        <span className={`badge badge--${rule.status}`}>{t(`rule.status.${rule.status}`)}</span>
      </div>
      <p className="rule__sentence">{rule.sentence_da}</p>
      {rule.assumptions.map((a) => (
        <p className="assumption" key={a.text}>
          <span className={a.confirmed ? "flag flag--ok" : "flag"} aria-hidden />
          <span>
            {a.text} <em className="faint">· {a.confirmed ? t("rule.confirmed") : t("rule.notConfirmed")}</em>
          </span>
        </p>
      ))}
      <dl className="rule__meta">
        <div>
          <dt>{t("rule.version")}</dt>
          <dd>{rule.version}</dd>
        </div>
        <div>
          <dt>{t("rule.scope")}</dt>
          <dd>{scope}</dd>
        </div>
        <div>
          <dt>{t("rule.owner")}</dt>
          <dd>
            {rule.owner ?? t("rule.noOwner")}
            {rule.approved_at && ` · ${formatDate(rule.approved_at)}`}
          </dd>
        </div>
        <div>
          <dt>{t("rule.source")}</dt>
          <dd>{rule.source}</dd>
        </div>
      </dl>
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
      {isLoading && <p className="muted">{t("pages.rules.loading")}</p>}
      {isError && <Notice tone="error" title={t("pages.rules.error")} />}
      <div className="rules">
        <nav aria-label={t("pages.rules.contents")}>
          <ul className="toc">
            {byStep.map(({ step, rules }) => (
              <li key={step}>
                <a href={`#step-${step}`}>
                  <span className="toc__num">{step === "manual" ? "·" : step}</span>
                  {t(`steps.${step}`)}
                  <span className="toc__count">{rules.length}</span>
                </a>
              </li>
            ))}
          </ul>
        </nav>
        <div>
          {byStep.map(({ step, rules }) => (
            <section key={step} id={`step-${step}`} className="rulestep" aria-labelledby={`step-title-${step}`}>
              <span className="rulestep__num" aria-hidden>
                {step === "manual" ? "·" : step}
              </span>
              <div>
                <h2 id={`step-title-${step}`} className="rulestep__title">
                  {t(`steps.${step}`)}
                </h2>
                {rules.map((r) => (
                  <Rule key={r.key} rule={r} />
                ))}
              </div>
            </section>
          ))}
        </div>
      </div>
    </>
  );
}
