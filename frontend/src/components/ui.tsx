import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { Icon, type IconName } from "./Icon";

export function PageHead({
  title,
  lead,
  step,
  actions,
}: {
  title: string;
  lead?: string;
  step?: number;
  actions?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <div className="page-head">
      <div>
        {step && <span className="eyebrow">{t("common.step", { n: step })}</span>}
        <h1>{title}</h1>
        {lead && <p className="page-head__lead">{lead}</p>}
      </div>
      {actions && <div className="page-head__actions">{actions}</div>}
    </div>
  );
}

export type FigureSpec = { label: string; value: string; note?: string; tone?: "primary" | "warning" };

export function Figures({ items }: { items: FigureSpec[] }) {
  return (
    <div className="figures">
      {items.map((f) => (
        <div className="figure" key={f.label} data-tone={f.tone}>
          <div className="figure__value">{f.value}</div>
          <div className="figure__label">{f.label}</div>
          {f.note && <div className="figure__note">{f.note}</div>}
        </div>
      ))}
    </div>
  );
}

export function Notice({
  tone,
  title,
  children,
}: {
  tone: "warning" | "error" | "success" | "info";
  title: string;
  children?: ReactNode;
}) {
  const icon: IconName = tone === "success" ? "check" : tone === "info" ? "info" : "alert";
  return (
    <div className={`notice notice--${tone}`} role={tone === "error" ? "alert" : undefined}>
      <span className="notice__icon">
        <Icon name={icon} />
      </span>
      <div>
        <div className="notice__title">{title}</div>
        {children && <div className="notice__body">{children}</div>}
      </div>
    </div>
  );
}

/** A quiet line drawing: five stations on a line, the motif of the tool. */
function LineArt() {
  return (
    <svg width="220" height="40" viewBox="0 0 220 40" fill="none" aria-hidden>
      <line x1="10" y1="20" x2="210" y2="20" stroke="currentColor" strokeWidth="1.5" />
      {[10, 60, 110, 160, 210].map((x) => (
        <circle key={x} cx={x} cy="20" r="6" fill="var(--color-surface)" stroke="currentColor" strokeWidth="1.5" />
      ))}
    </svg>
  );
}

export function Empty({
  title,
  text,
  action,
}: {
  title: string;
  text: string;
  action?: { to: string; label: string };
}) {
  return (
    <section className="empty">
      <div className="empty__art">
        <LineArt />
      </div>
      <p className="empty__title">{title}</p>
      <p className="empty__text">{text}</p>
      {action && (
        <Link to={action.to} className="btn btn--primary">
          {action.label} <Icon name="arrow" size={16} />
        </Link>
      )}
    </section>
  );
}

/** Business name first, M3 code second in grey. */
export function Named({ name, code }: { name?: string | null; code?: string | null }) {
  if (!code) return <span className="faint">–</span>;
  if (!name || name === code) return <span>{code}</span>;
  return (
    <span>
      {name} <span className="code">({code})</span>
    </span>
  );
}
