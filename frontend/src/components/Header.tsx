import { Fragment } from "react";
import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";
import { SETUP, WORKFLOW } from "../routes";
import { FactorySelect } from "./FactorySelect";
import { Logo } from "./Logo";

export function Header() {
  const { t, i18n } = useTranslation();
  const toggle = () => void i18n.changeLanguage(i18n.language === "da" ? "en" : "da");
  return (
    <header>
      <div className="topbar">
        <span className="topbar__product">{t("app.product")}</span>
        <Logo />
        <div className="topbar__right">
          <button className="lang" onClick={toggle} aria-label={t("header.languageSwitchLabel")}>
            {t("header.languageSwitch")}
          </button>
          <FactorySelect />
        </div>
      </div>
      <nav className="nav" aria-label={t("menu.main")}>
        <div className="nav__group" aria-label={t("menu.workflow")}>
          {WORKFLOW.map((item, i) => (
            <Fragment key={item.key}>
              {i > 0 && (
                <span className="nav__chevron" aria-hidden>
                  ›
                </span>
              )}
              <NavLink to={item.path} className="nav__link">
                <span className="nav__step" aria-hidden>
                  {item.step}
                </span>
                {t(`menu.${item.key}`)}
              </NavLink>
            </Fragment>
          ))}
        </div>
        <div className="nav__group" aria-label={t("menu.setup")}>
          {SETUP.map((item) => (
            <NavLink key={item.key} to={item.path} className="nav__link">
              {t(`menu.${item.key}`)}
            </NavLink>
          ))}
        </div>
      </nav>
    </header>
  );
}
