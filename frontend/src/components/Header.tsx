import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";
import { SETUP } from "../routes";
import { FactorySelect } from "./FactorySelect";
import { Logo } from "./Logo";
import { Rail } from "./Rail";

export function Header() {
  const { t, i18n } = useTranslation();
  const toggle = () => void i18n.changeLanguage(i18n.language === "da" ? "en" : "da");
  return (
    <header className="header">
      <div className="topbar">
        <span className="topbar__product caps">
          <span className="topbar__mark" aria-hidden />
          {t("app.product")}
        </span>
        <Logo />
        <div className="topbar__right">
          <button className="lang" onClick={toggle} aria-label={t("header.languageSwitchLabel")}>
            {t("header.languageSwitch")}
          </button>
          <span className="topbar__divider" aria-hidden />
          <FactorySelect />
        </div>
      </div>
      <nav className="rail" aria-label={t("menu.main")}>
        <Rail />
        <div className="setup" aria-label={t("menu.setup")}>
          {SETUP.map((item) => (
            <NavLink key={item.key} to={item.path} className="setup__link" data-testid={`nav-${item.key}`}>
              {t(`menu.${item.key}`)}
            </NavLink>
          ))}
        </div>
      </nav>
    </header>
  );
}
