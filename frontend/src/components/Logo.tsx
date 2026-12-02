import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

/** TCM's logo file from /brand when supplied; a typographic wordmark until then. */
export function Logo() {
  const { t } = useTranslation();
  const [missing, setMissing] = useState(false);
  return (
    <Link to="/" className="logo" aria-label={t("app.logoAlt")}>
      {missing ? (
        <span className="logo__wordmark" data-testid="logo-wordmark">
          TCM Group
        </span>
      ) : (
        <img src="/brand/tcm-group-logo.svg" alt={t("app.logoAlt")} onError={() => setMissing(true)} />
      )}
    </Link>
  );
}
